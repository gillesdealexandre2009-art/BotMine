"""Prepara as imagens da NAGATORO_REFERENCE_LIBRARY usadas nos banners (inteiras, sem cortar; só reduzidas).
   python tools/banners/retratos.py        Saída: tools/banners/retratos/<nome>.webp. Créditos em tools/banners/CREDITOS.md."""
from pathlib import Path

from PIL import Image

RAIZ = Path(__file__).resolve().parent.parent.parent
BIB = RAIZ / "NAGATORO_REFERENCE_LIBRARY"
SAIDA = Path(__file__).resolve().parent / "retratos"
# nome do banner: arquivo da biblioteca (o número basta: fanart_NNN / official_NNN)
USO = {
    "boas_vindas_1": "official_001",
    "boas_vindas_2": "official_122",
    "boas_vindas_3": "fanart_115",
    "boas_vindas_4": "official_125",
    "boas_vindas_5": "fanart_127",
    "bump_1": "fanart_012",
    "bump_2": "official_141",
    "bump_3": "fanart_056",
    "bump_4": "official_118",
    "bump_5": "fanart_009",
    "bump_chamada_1": "fanart_107",
    "bump_chamada_2": "official_121",
    "bump_chamada_3": "fanart_006",
    "bump_chamada_4": "official_119",
    "bump_chamada_5": "official_120",
    "bump_ok_1": "fanart_074",
    "bump_ok_2": "official_133",
    "bump_ok_3": "fanart_102",
    "bump_ok_4": "official_135",
    "bump_ok_5": "fanart_148",
    "changelog_1": "fanart_042",
    "changelog_2": "official_139",
    "changelog_3": "fanart_046",
    "changelog_4": "fanart_121",
    "changelog_5": "official_145",
    "comandos_1": "fanart_067",
    "comandos_2": "fanart_028",
    "comandos_3": "fanart_064",
    "comandos_4": "fanart_038",
    "comandos_5": "official_103",
    "cores_1": "fanart_098",
    "cores_2": "official_124",
    "cores_3": "fanart_033",
    "cores_4": "official_115",
    "cores_5": "official_137",
    "dm_1": "fanart_014",
    "dm_2": "official_113",
    "dm_3": "fanart_060",
    "dm_4": "fanart_131",
    "dm_5": "fanart_117",
    "duvidas_1": "official_026",
    "duvidas_2": "fanart_058",
    "duvidas_3": "fanart_092",
    "duvidas_4": "fanart_096",
    "duvidas_5": "fanart_065",
    "genero_1": "fanart_130",
    "genero_2": "fanart_140",
    "genero_3": "fanart_087",
    "genero_4": "official_104",
    "genero_5": "fanart_041",
    "idade_1": "official_142",
    "idade_2": "fanart_111",
    "idade_3": "official_114",
    "idade_4": "fanart_108",
    "idade_5": "official_099",
    "infos_1": "fanart_081",
    "infos_2": "official_127",
    "infos_3": "official_105",
    "infos_4": "official_101",
    "infos_5": "fanart_083",
    "kitsune_1": "fanart_147",
    "kitsune_2": "official_102",
    "kitsune_3": "fanart_125",
    "kitsune_4": "fanart_126",
    "kitsune_5": "official_123",
    "lore_1": "fanart_097",
    "lore_2": "official_144",
    "lore_3": "fanart_139",
    "lore_4": "official_147",
    "lore_5": "official_146",
    "regras_1": "fanart_034",
    "regras_2": "fanart_002",
    "regras_3": "fanart_015",
    "regras_4": "official_036",
    "regras_5": "fanart_021",
    "tickets_1": "fanart_048",
    "tickets_2": "official_012",
    "tickets_3": "official_013",
    "tickets_4": "official_037",
    "tickets_5": "official_014",
    "verificacao_1": "fanart_039",
    "verificacao_2": "official_021",
    "verificacao_3": "official_016",
    "verificacao_4": "official_046",
    "verificacao_5": "official_003",
    "ip_1": "official_008",
    "ip_2": "fanart_088",
    "ip_3": "official_002",
    "ip_4": "official_029",
    "ip_5": "official_007"
}
SAIDA.mkdir(exist_ok=True)
INDICE = {p.stem: p for p in BIB.rglob("*") if p.is_file()}
for banner, ref in USO.items():
    achados = [INDICE[ref]] if ref in INDICE else []
    if not achados:
        print("sem", ref)
        continue
    a = Image.open(achados[0]).convert("RGB")
    a.thumbnail((900, 900), Image.LANCZOS)
    a.save(SAIDA / f"{banner}.webp", quality=90, method=6)
    print(banner, ref, a.size)
