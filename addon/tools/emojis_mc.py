"""Gera os glyphs dos emojis do servidor do Discord para o Minecraft (integração de emojis).

Baixa os emojis do servidor (API do Discord, só leitura), monta a folha `vulpus_rp/font/glyph_E4.png` (16x16 células, até 256 emojis;
animados usam o primeiro quadro) e escreve a tabela nome → caractere em `vulpus_bp/scripts/emojis.js` e `vulpus_chat_bp/scripts/emojis.js`.
Depois é só subir o RP e os dois BPs: no jogo, ":nome:" no chat (e nas mensagens que vêm do Discord) vira a imagem do emoji.

Uso:
    python tools/emojis_mc.py                      (lista pela API pública do bot; não precisa de token)
    python tools/emojis_mc.py --api=https://...    (outro endereço do bot)
    DISCORD_TOKEN=... python tools/emojis_mc.py <id_do_servidor>   (direto no Discord; o token NUNCA vai para o repositório)
"""
from __future__ import annotations

import io
import json
import os
import re
import sys
import urllib.request
from pathlib import Path

from PIL import Image

ADDON = Path(__file__).resolve().parent.parent
CELULA = 32  # igual aos glyphs que já existem (glyph_E2: 512x512, 16x16 células de 32 px)
MAX = 256
BASE = 0xE400

CABECALHO = """// @ts-check
// Emojis do servidor do Discord como glyphs do RP (font/glyph_E4.png). Arquivo GERADO por tools/emojis_mc.py: não edite à mão.
// Sem a folha gerada, a tabela fica vazia e ":nome:" continua como texto (nada quebra).

/** @type {Readonly<Record<string, string>>} nome (minúsculo) → caractere do glyph */
"""
RODAPE = """
/**
 * Troca ":nome:" pelo glyph do emoji (só nomes da tabela) e volta para a cor do texto depois de cada um.
 * @param {string} texto @param {string} [corDepois]
 */
export function comEmojis(texto, corDepois = "§f") {
  if (!texto.includes(":")) return texto;
  return texto.replace(/:([a-z0-9_]{2,32}):/gi, (tudo, nome) => {
    const g = EMOJIS[String(nome).toLowerCase()];
    return g ? `§f${g}§r${corDepois}` : tudo;
  });
}
"""


def baixar(url: str, token: str | None = None) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "VulpusEmojis/1.0", **({"Authorization": f"Bot {token}"} if token else {})})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def montar(emojis: list[dict], imagens: dict[str, bytes]) -> tuple[Image.Image, dict[str, str]]:
    """Folha 16x16 e tabela nome → caractere (puro: testável sem rede)."""
    folha = Image.new("RGBA", (CELULA * 16, CELULA * 16), (0, 0, 0, 0))
    tabela: dict[str, str] = {}
    usados: set[str] = set()
    i = 0
    for e in emojis:
        nome = re.sub(r"[^a-z0-9_]", "", str(e.get("name", "")).lower())[:32]
        if len(nome) < 2 or nome in usados or str(e["id"]) not in imagens or i >= MAX:
            continue
        img = Image.open(io.BytesIO(imagens[str(e["id"])]))
        img.seek(0)
        img = img.convert("RGBA")
        img.thumbnail((CELULA - 4, CELULA - 4), Image.LANCZOS)
        x, y = (i % 16) * CELULA, (i // 16) * CELULA
        folha.paste(img, (x + (CELULA - img.width) // 2, y + (CELULA - img.height) // 2), img)
        tabela[nome] = chr(BASE + i)
        usados.add(nome)
        i += 1
    return folha, tabela


def escrever(folha: Image.Image, tabela: dict[str, str]) -> None:
    (ADDON / "vulpus_rp" / "font").mkdir(parents=True, exist_ok=True)
    folha.save(ADDON / "vulpus_rp" / "font" / "glyph_E4.png")
    corpo = "export const EMOJIS = Object.freeze({\n" + "".join(f"  {json.dumps(n)}: \"\\u{ord(c):04X}\",\n" for n, c in tabela.items()) + "});\n"
    for destino in ("vulpus_bp/scripts/emojis.js", "vulpus_chat_bp/scripts/emojis.js"):
        (ADDON / destino).write_text(CABECALHO + corpo + RODAPE, encoding="utf-8")


API_PADRAO = "https://botmine-production-70b0.up.railway.app"


def main() -> None:
    """Sem token: lê a lista pela API pública do bot (/painel/api/publico/emojis). Com DISCORD_TOKEN e o id do servidor: direto no Discord."""
    token = os.getenv("DISCORD_TOKEN", "").strip()
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if token and args:
        lista = json.loads(baixar(f"https://discord.com/api/v10/guilds/{int(args[0])}/emojis", token))
    else:
        api = next((a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--api=")), API_PADRAO).rstrip("/")
        lista = json.loads(baixar(f"{api}/painel/api/publico/emojis"))["emojis"]
    lista = [e for e in lista if e.get("available", True)]
    lista.sort(key=lambda e: (bool(e.get("animated")), str(e.get("name", "")).lower()))  # estáticos primeiro
    imagens = {}
    for e in lista[:MAX]:
        ext = "gif" if e.get("animated") else "png"
        imagens[str(e["id"])] = baixar(f"https://cdn.discordapp.com/emojis/{e['id']}.{ext}?size=64")
    folha, tabela = montar(lista, imagens)
    escrever(folha, tabela)
    print(f"{len(tabela)} emoji(s) prontos: suba vulpus_rp/font/glyph_E4.png e os dois emojis.js.")


if __name__ == "__main__":
    main()
