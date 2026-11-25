#!/usr/bin/env python3
"""Emojis PADRÃO do teclado (os mais usados) como glyphs do RP: `vulpus_rp/font/glyph_E5.png` + tabela `emojis_padrao.js`.

No Bedrock o emoji do teclado (😀) aparece como quadradinho: a fonte do jogo não tem esses desenhos. Aqui cada emoji vira um glyph da nossa folha
(página E5, a partir de U+E500) e o jogo troca o emoji pelo glyph ao mostrar o chat (e troca de volta ao mandar para o Discord).

Desenhos: Twemoji (https://github.com/jdecked/twemoji), © Twitter, Inc. e colaboradores, licença CC-BY 4.0 (créditos em addon/CREDITOS.md).
Baixa os PNG de 72 px (cache em tools/.cache_twemoji, fora do git) e desenha cada um num quadrado de 64 px, a folha é 1024x1024.

Tamanho na tela: no Bedrock 1 pixel desenhado vale 1 unidade de tela (a letra tem 8), então o emoji tem `TAM` pixels de lado. A folha é 256x256
(células de 16 px), como as do próprio jogo. Folha maior não ajuda: o emoji só ficaria maior.

Uso, a partir da pasta addon/:   python tools/emojis_padrao.py
"""
from __future__ import annotations

import json
import sys
import urllib.request
from pathlib import Path

from PIL import Image

import emoji_pixel
import emoji_rosto
import emoji_sprites

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True
ADDON = Path(__file__).resolve().parent.parent
CACHE = Path(__file__).resolve().parent / ".cache_twemoji"
CELULA = 16  # folha 256x256 (16x16 células de 16 px). No Bedrock 1 pixel desenhado = 1 unidade de tela: folha maior NÃO deixa o emoji menor, só maior
TAM = 14  # tamanho do desenho (= unidades de tela): 14 fica um pouco maior que a letra (8), como os emojis do próprio Minecraft
DESCE = 1  # quanto o desenho desce na célula, para alinhar com o texto (ajuste aqui se ficar alto ou baixo demais)
BASE = 0xE500
URL = "https://raw.githubusercontent.com/jdecked/twemoji/main/assets/72x72/{}.png"

# Os mais usados, em grupos (o painel do chat mostra nesta ordem). Cada item: código Unicode em hexadecimal.
GRUPOS: list[tuple[str, list[str]]] = [
    ("Carinhas", "1f600 1f603 1f604 1f601 1f606 1f605 1f602 1f923 1f60a 1f607 1f642 1f643 1f609 1f60c 1f60d 1f970 1f618 1f617 1f619 1f61a 1f60b 1f61b 1f61c 1f92a 1f61d 1f911 1f917 1f92d 1f92b 1f914 1f910 1f928 1f610 1f611 1f636 1f60f 1f612 1f644 1f62c 1f925 1f60c 1f614 1f62a 1f924 1f634 1f637 1f912 1f915 1f922 1f92e 1f927 1f975 1f976 1f974 1f635 1f92f 1f920 1f973 1f60e 1f913 1f9d0 1f615 1f61f 1f641 2639 1f62e 1f62f 1f632 1f633 1f97a 1f626 1f627 1f628 1f630 1f625 1f622 1f62d 1f631 1f616 1f623 1f61e 1f613 1f629 1f62b 1f971 1f624 1f621 1f620 1f92c 1f608 1f47f 1f480 1f4a9 1f921 1f47b 1f47d 1f916".split()),
    ("Gestos", "1f44d 1f44e 1f44a 270a 1f91b 1f91c 1f44f 1f64c 1f450 1f932 1f91d 1f64f 270c 1f91e 1f91f 1f918 1f44c 1f90f 1f448 1f449 1f446 1f447 261d 270b 1f91a 1f590 1f596 1f44b 1f919 1f4aa 1f595 270d 1f485 1f933".split()),
    ("Coracoes e simbolos", "2764 1f9e1 1f49b 1f49a 1f499 1f49c 1f5a4 1f90d 1f90e 1f494 2763 1f495 1f49e 1f493 1f497 1f496 1f498 1f49d 1f4af 1f4a2 1f4a5 1f4ab 1f4a6 1f4a8 1f573 1f4a3 1f4ac 1f4ad 1f4a4 2728 1f31f 2b50 1f525 26a1 1f308 2600 1f319 2744 1f4a7 2705 274c 2757 2753 26a0 1f6ab 1f197 1f195 1f198 1f51e".split()),
    ("Bichos e natureza", "1f436 1f431 1f42d 1f439 1f430 1f98a 1f43b 1f43c 1f428 1f42f 1f981 1f42e 1f437 1f438 1f435 1f648 1f649 1f64a 1f414 1f427 1f426 1f985 1f989 1f987 1f43a 1f417 1f434 1f984 1f41d 1f98b 1f40c 1f41e 1f422 1f40d 1f996 1f419 1f980 1f420 1f42c 1f433 1f40a 1f332 1f333 1f334 1f335 1f33b 1f337 1f339 1f340 1f341 1f344 1f338".split()),
    ("Comida", "1f34e 1f34a 1f34b 1f34c 1f349 1f347 1f353 1f352 1f351 1f34d 1f95d 1f345 1f955 1f33d 1f354 1f355 1f32d 1f32e 1f35f 1f357 1f356 1f363 1f35c 1f35d 1f370 1f382 1f36a 1f36b 1f36d 1f369 1f366 1f37f 1f95b 2615 1f375 1f37a 1f37b 1f942 1f377".split()),
    ("Jogos e objetos", "26bd 1f3c0 1f3c8 1f3be 1f3ae 1f3b2 1f3af 1f3b5 1f3a7 1f3a4 1f3b8 1f3c6 1f3c5 1f947 1f948 1f949 1f451 1f48e 1f4b0 1f381 1f389 1f38a 1f388 1f4f1 1f4bb 1f4a1 1f4da 270f 1f4cc 1f511 1f512 1f528 26cf 1f5e1 1f6e1 1f3f9 1f9ea 1f4a3 1f9f1 1f680 2708 1f697 26a1".split()),
]
# ajustes por emoji (parâmetros de emoji_pixel.pixelar) quando o padrão não fica bom: código Unicode -> {corpo, cores}
AJUSTES: dict[str, dict] = {}
# o mesmo emoji não entra duas vezes (a ordem dos grupos manda)
VISTOS: set[str] = set()


# quantos de cada grupo entram (a folha tem 256 lugares; a ordem de cada grupo é da mais para a menos usada)
LIMITES = {"Carinhas": 72, "Gestos": 30, "Coracoes e simbolos": 44, "Bichos e natureza": 30, "Comida": 28, "Jogos e objetos": 34}


def lista() -> list[tuple[str, str]]:
    """[(grupo, código)] sem repetição."""
    saida = []
    for nome, codigos in GRUPOS:
        for c in codigos[: LIMITES.get(nome, 40)]:
            if c not in VISTOS:
                VISTOS.add(c)
                saida.append((nome, c))
    return saida


def baixar(codigo: str) -> Image.Image | None:
    CACHE.mkdir(exist_ok=True)
    arq = CACHE / f"{codigo}.png"
    if not arq.exists():
        for variante in (codigo, codigo + "-fe0f"):
            try:
                req = urllib.request.Request(URL.format(variante), headers={"User-Agent": "VulpusEmojis/1.0"})
                arq.write_bytes(urllib.request.urlopen(req, timeout=30).read())
                break
            except Exception:
                continue
    if not arq.exists():
        return None
    return Image.open(arq).convert("RGBA")


def main() -> None:
    itens = lista()
    folha = Image.new("RGBA", (CELULA * 16, CELULA * 16), (0, 0, 0, 0))
    tabela: list[dict] = []
    for nome, codigo in itens:
        if len(tabela) >= 256:
            break
        img = baixar(codigo)
        if img is None:
            print("sem imagem:", codigo)
            continue
        pos_no_grupo = sum(1 for t in tabela if t["grupo"] == nome)
        espec = emoji_rosto.CARINHAS.get(pos_no_grupo) if nome == "Carinhas" else emoji_rosto.MACACOS.get(codigo)
        if espec is not None:
            img = emoji_rosto.rosto(espec)  # carinhas e macacos: desenhados por peças (olhos, boca, extras), sem derreter
        elif codigo in emoji_sprites.SPRITES:
            img = emoji_sprites.SPRITES[codigo]()  # desenhado à mão
        else:
            img = emoji_pixel.pixelar(img, **AJUSTES.get(codigo, {}))  # o resto: pixel art a partir do desenho
            for rx, ry, rc in emoji_sprites.RETOQUES.get(codigo, []):
                if 0 <= rx < img.width and 0 <= ry < img.height:
                    img.putpixel((rx, ry), (*rc, 255))
        i = len(tabela)
        x, y = (i % 16) * CELULA + (CELULA - img.width) // 2, (i // 16) * CELULA + DESCE
        folha.alpha_composite(img, (x, y))
        tabela.append({"grupo": nome, "emoji": chr(int(codigo, 16)), "glyph": chr(BASE + i)})
    (ADDON / "vulpus_rp/font").mkdir(parents=True, exist_ok=True)
    folha.save(ADDON / "vulpus_rp/font/glyph_E5.png")
    (Path(__file__).resolve().parent / "emojis_padrao.json").write_text(json.dumps(tabela, ensure_ascii=False, indent=1), encoding="utf-8")
    corpo = "// @ts-check\n// Emojis PADRÃO do teclado como glyphs do RP (font/glyph_E5.png). GERADO por tools/emojis_padrao.py: não edite à mão.\n// Desenhos: Twemoji (CC-BY 4.0), veja addon/CREDITOS.md.\n\n"
    corpo += "/** @type {Readonly<Record<string, string>>} emoji Unicode → caractere do glyph */\nexport const PADRAO = Object.freeze({\n"
    corpo += "".join(f'  "\\u{{{ord(t["emoji"]):X}}}": "\\u{ord(t["glyph"]):04X}",\n' for t in tabela) + "});\n"
    # grupos para o menu "Emoji do nome" do visual Kitsune (por grupo, na ordem do painel)
    grupos: dict[str, list[str]] = {}
    for t in tabela:
        grupos.setdefault(t["grupo"], []).append(t["glyph"])
    nomes = {"Coracoes e simbolos": "Corações e símbolos"}
    linhas = [
        "// @ts-check",
        '// Grupos dos emojis PADRÃO (menu "Emoji do nome"). GERADO por tools/emojis_padrao.py: não edite à mão.',
        "",
        "/** @type {readonly { nome: string, glyphs: string[] }[]} */",
        "export const GRUPOS_EMOJI = Object.freeze([",
    ]
    for g, itens_g in grupos.items():
        glyphs = ", ".join('"\\u%04X"' % ord(c) for c in itens_g)
        linhas.append("  { nome: " + json.dumps(nomes.get(g, g), ensure_ascii=False) + ", glyphs: [" + glyphs + "] },")
    linhas.append("]);")
    (ADDON / "vulpus_bp/scripts/emojis_grupos.js").write_text("\n".join(linhas) + "\n", encoding="utf-8")
    for destino in ("vulpus_bp/scripts/emojis_padrao.js", "vulpus_chat_bp/scripts/emojis_padrao.js"):
        (ADDON / destino).write_text(corpo, encoding="utf-8")
    print(f"{len(tabela)} emoji(s) padrão prontos (folha {CELULA * 16}x{CELULA * 16}).")


if __name__ == "__main__":
    main()
