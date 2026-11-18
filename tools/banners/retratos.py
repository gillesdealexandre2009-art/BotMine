"""Prepara as imagens da NAGATORO_REFERENCE_LIBRARY usadas nos banners (inteiras, sem cortar; só reduzidas).
   python tools/banners/retratos.py        Saída: tools/banners/retratos/<nome>.webp. Créditos em tools/banners/CREDITOS.md."""
from pathlib import Path

from PIL import Image

RAIZ = Path(__file__).resolve().parent.parent.parent
BIB = RAIZ / "NAGATORO_REFERENCE_LIBRARY"
SAIDA = Path(__file__).resolve().parent / "retratos"
# nome do banner: arquivo da biblioteca (o número basta: fanart_NNN / official_NNN)
USO = {
    "boas_vindas_1": "official_001", "boas_vindas_2": "fanart_115", "boas_vindas_3": "official_122", "bump": "fanart_012",
    "bump_chamada": "fanart_107", "bump_ok": "official_121", "changelog": "fanart_074", "comandos": "fanart_067", "cores": "fanart_098",
    "dm": "fanart_014", "duvidas": "official_026", "genero": "fanart_056", "idade": "official_142", "infos": "fanart_081",
    "kitsune": "fanart_147", "lore": "fanart_097", "regras": "fanart_028", "tickets": "fanart_048", "verificacao": "fanart_039",
    "ip": "official_008",
}
SAIDA.mkdir(exist_ok=True)
for banner, ref in USO.items():
    achados = [p for p in BIB.rglob(f"{ref}.*")]
    if not achados:
        print("sem", ref)
        continue
    a = Image.open(achados[0]).convert("RGB")
    a.thumbnail((900, 900), Image.LANCZOS)
    a.save(SAIDA / f"{banner}.webp", quality=90, method=6)
    print(banner, ref, a.size)
