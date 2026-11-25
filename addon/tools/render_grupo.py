"""Folha de conferência dos emojis padrão (de um grupo), grandes e numerados. Uso: python tools/render_grupo.py <grupo> [saida.png]"""
import json, sys, unicodedata
from pathlib import Path
from PIL import Image, ImageDraw
ADDON = Path(__file__).resolve().parent.parent
grupo = sys.argv[1]
saida = sys.argv[2] if len(sys.argv) > 2 else "grupo.png"
tab = json.loads((ADDON / "tools/emojis_padrao.json").read_text(encoding="utf-8"))
folha = Image.open(ADDON / "vulpus_rp/font/glyph_E5.png").convert("RGBA")
itens = [(i, t) for i, t in enumerate(tab) if t["grupo"] == grupo]
ESC, COLS = 7, 10
cel = 18 * ESC
img = Image.new("RGBA", (COLS * cel, ((len(itens) + COLS - 1) // COLS) * (cel + 14)), (40, 42, 56, 255))
d = ImageDraw.Draw(img)
for n, (i, t) in enumerate(itens):
    code = ord(t["glyph"]) - 0xE500
    x0, y0 = (code % 16) * 16, (code // 16) * 16
    g = folha.crop((x0, y0, x0 + 16, y0 + 16)).resize((16 * ESC, 16 * ESC), Image.NEAREST)
    cx, cy = (n % COLS) * cel, (n // COLS) * (cel + 14)
    img.alpha_composite(g, (cx + ESC, cy + 12))
    d.text((cx + 3, cy + 1), f"{n} {ord(t['emoji']):x} {unicodedata.name(t['emoji'], '?').lower()[:16]}", fill=(190, 195, 215, 255))
img.save(saida)
print(len(itens))
