"""THE THREE CROWNS no addon: lógica (atividade/AFK, tags, abate, /king, coroa cosmética) num mundo falso no Node e a conferência dos arquivos
do pack (entidade, modelo, textura, glifos, chat). Prova a lógica e a fiação, NÃO o visual dentro do jogo."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

AQUI = Path(__file__).resolve().parent
ADDON = AQUI.parent / "addon"
BP = ADDON / "vulpus_bp"
RP = ADDON / "vulpus_rp"
CHAT = ADDON / "vulpus_chat_bp"

node = pytest.mark.skipif(not shutil.which("node"), reason="node não instalado")


@node
def test_logica_dos_reis_no_jogo():
    saida = subprocess.run(["node", "--import", "./registro.mjs", "teste.mjs"], cwd=AQUI / "reis_harness", capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert saida.returncode == 0 and "FALHA" not in saida.stdout, saida.stdout[-2500:] + saida.stderr[-1500:]


@node
def test_chat_mostra_a_coroa_de_cada_dimensao():
    script = (
        "import { montarLinha } from './formato.js';"
        "const base = { nivel: 3, rank: 0, cargo: 0, recompensa: 0, kitsune: false, cla: null, apelido: '', tema: '', msgCor: '', emoji: '' };"
        "console.log(JSON.stringify([montarLinha('Ana', base, 'oi'), montarLinha('Ana', { ...base, reis: 'on' }, 'oi'), montarLinha('Ana', { ...base, reis: 'x<' }, 'oi')]));"
    )
    saida = subprocess.run(["node", "--input-type=module", "-e", script], cwd=CHAT / "scripts", capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert saida.returncode == 0, saida.stderr
    sem, com, lixo = json.loads(saida.stdout)
    assert "" not in sem and "" not in sem
    assert "" in com and "" in com and "" not in com  # Overworld e Nether
    assert "" not in lixo  # letra fora de o/n/e nunca vira coroa
    assert not re.search("[♛👑]", sem + com), "o Minecraft não desenha o caractere de coroa"


def test_chat_so_aceita_a_tag_de_rei_bem_formada():
    canal = (CHAT / "scripts/canal.js").read_text(encoding="utf-8")
    assert "const TAG_REI = /^vulpus:rei:([one]{1,3})$/;" in canal
    reis = (BP / "scripts/sistemas/reis.js").read_text(encoding="utf-8")
    assert 'const TAG_REI = "vulpus:rei:";' in reis


def test_glifos_das_coroas_batem_nos_tres_lugares():
    glyphs = (BP / "scripts/glyphs.js").read_text(encoding="utf-8")
    formato = (CHAT / "scripts/formato.js").read_text(encoding="utf-8")
    for nome, cod in (("CORONA_VERDE", "\\uE238"), ("CORONA_RUBI", "\\uE239"), ("CORONA_VAZIO", "\\uE23A")):
        assert f'{nome}: "{cod}"' in glyphs, nome
        assert f'{nome}: "{cod}"' in formato, nome
    # a folha da fonte tem os três desenhos (colunas 8 a 10 da linha 3 do E2)
    from PIL import Image

    folha = Image.open(RP / "font/glyph_E2.png").convert("RGBA")
    c = folha.width // 16
    for col in (8, 9, 10):
        celula = folha.crop((col * c, 3 * c, (col + 1) * c, 4 * c))
        assert celula.getchannel("A").getbbox() is not None, f"glifo vazio na coluna {col}"


def test_entidade_da_coroa_tem_cliente_modelo_e_textura():
    bp = json.loads((BP / "entities/coroa_rei.json").read_text(encoding="utf-8"))["minecraft:entity"]["description"]
    assert bp["identifier"] == "vulpus:coroa_rei"
    assert bp["properties"]["vulpus:dim"]["range"] == [0, 2]
    cliente = json.loads((RP / "entity/coroa_rei.entity.json").read_text(encoding="utf-8"))["minecraft:client_entity"]["description"]
    assert cliente["identifier"] == "vulpus:coroa_rei"
    assert list(cliente["geometry"]) == ["verdant", "infernal", "void"]
    for chave, geo in cliente["geometry"].items():
        arquivo = RP / "models/entity" / f"coroa_{chave}_vestivel.geo.json"
        ident = json.loads(arquivo.read_text(encoding="utf-8"))["minecraft:geometry"][0]["description"]["identifier"]
        assert ident == geo, (chave, ident, geo)
        assert (RP / f"{cliente['textures'][chave]}.png").is_file(), chave
    rc = json.loads((RP / "render_controllers/coroa_rei.render_controllers.json").read_text(encoding="utf-8"))["render_controllers"]
    controle = rc[cliente["render_controllers"][0]]
    assert "vulpus:dim" in controle["geometry"] and "vulpus:oculto" in controle["part_visibility"][0]["*"]
    assert "distance_from_camera" in controle["part_visibility"][0]["*"], "na primeira pessoa a coroa some (não tapa a visão)"


def test_textos_do_jogo_sem_caractere_de_coroa():
    for arq in ("textos/reis.js", "sistemas/reis.js", "sistemas/reis_coroa.js"):
        texto = (BP / "scripts" / arq).read_text(encoding="utf-8")
        assert not re.search("[♛♚♔👑]", texto), f"{arq}: o Minecraft não desenha esse caractere"
