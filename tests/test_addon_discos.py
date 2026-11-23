"""Discos musicais da VULPUS: itens, sons e ícones coerentes; entrega dos guardiões sem repetir e sem perder disco."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
BP = RAIZ / "addon" / "vulpus_bp"
RP = RAIZ / "addon" / "vulpus_rp"
REGRAS = (BP / "scripts" / "sistemas" / "discos_regras.js").as_uri()
IDS = ["laco_ambar", "ecos_cidade", "canto_aguas", "brisa_timida", "ultima_danca", "pedido_onix", "flor_rasa", "dama_cristal", "baka_neon"]


def js(corpo: str):
    codigo = f'import * as R from "{REGRAS}"; console.log(JSON.stringify((() => {{ {corpo} }})()));'
    r = subprocess.run(["node", "--input-type=module", "-e", codigo], capture_output=True, text=True, encoding="utf-8", timeout=30, check=True)
    return json.loads(r.stdout)


def test_itens_sons_e_icones_dos_tres_discos():
    sons = json.loads((RP / "sounds" / "sound_definitions.json").read_text(encoding="utf-8"))["sound_definitions"]
    icones = json.loads((RP / "textures" / "item_texture.json").read_text(encoding="utf-8"))["texture_data"]
    pt = (RP / "texts" / "pt_BR.lang").read_text(encoding="utf-8")
    pixels = set()
    for d in IDS:
        item = json.loads((BP / "items" / f"disco_{d}.json").read_text(encoding="utf-8"))["minecraft:item"]
        assert item["description"]["identifier"] == f"vulpus:disco_{d}"
        assert item["description"]["menu_category"]["group"] == "vulpus:itemGroup.name.vulpus_discos"
        assert f"vulpus.musica_{d}" in sons  # tocada pela Jukebox Vulpus (script), não pelo toca-discos do jogo
        assert (RP / "sounds" / "vulpus" / f"disco_{d}.ogg").exists()
        assert f"vulpus_disco_{d}" in icones and f"item.vulpus:disco_{d}.name=" in pt
        assert item["components"]["minecraft:max_stack_size"] == 1
        from PIL import Image
        im = Image.open(RP / "textures" / "vulpus" / "itens" / f"disco_{d}.png")
        assert im.size == (16, 16)
        pixels.add(im.tobytes())
    assert len(pixels) == len(IDS)  # ícones diferentes


@pytest.mark.skipif(shutil.which("ffprobe") is None, reason="precisa do ffprobe")
def test_duracao_do_item_e_a_do_arquivo_e_o_audio_e_vorbis():
    for d in IDS:
        arq = RP / "sounds" / "vulpus" / f"disco_{d}.ogg"
        j = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=codec_name:format=duration", "-of", "json", str(arq)],
                                      capture_output=True, text=True, check=True).stdout)
        assert j["streams"][0]["codec_name"] == "vorbis"
        cat = (BP / "scripts" / "textos" / "discos_catalogo.js").read_text(encoding="utf-8")
        duracao = float(re.search(rf'chave: "{d}".*?duracao: ([0-9.]+)', cat).group(1))
        assert abs(duracao - float(j["format"]["duration"])) < 0.01


@pytest.mark.skipif(shutil.which("node") is None, reason="precisa do Node")
def test_um_disco_por_andar_sem_repetir():
    r = js("""
      const a = R.planejar(R.vazio(), 1, 100);
      const b = R.planejar(a.reg, 1, 200);          // matou o mesmo guardião de novo
      const c = R.planejar(b.reg, 2, 300);
      const d = R.planejar(c.reg, 9, 400);          // andar sem disco
      return { a: a.entregar, b: b.entregar, c: c.entregar, d: d.entregar, obtidos: Object.keys(d.reg.obtidos), t: a.reg.obtidos["vulpus:disco_laco_ambar"] };
    """)
    assert r["a"] == "vulpus:disco_laco_ambar" and r["b"] == "" and r["c"] == "vulpus:disco_ecos_cidade" and r["d"] == "" and r["t"] == 100
    assert r["obtidos"] == ["vulpus:disco_laco_ambar", "vulpus:disco_ecos_cidade"]


@pytest.mark.skipif(shutil.which("node") is None, reason="precisa do Node")
def test_pendente_nao_duplica_e_o_registro_aguenta_lixo():
    r = js("""
      const a = R.planejar(R.vazio(), 3, 1).reg;
      const p = R.guardarPendente(R.guardarPendente(a, "vulpus:disco_canto_aguas"), "vulpus:disco_canto_aguas");
      const depois = R.planejar(p, 3, 2);           // o disco pendente NÃO é dado de novo
      const b = R.baixarPendente(p, "vulpus:disco_canto_aguas");
      return { pend: p.pendentes, de: depois.entregar, b: b.pendentes, col: R.colecao(p).map((x) => x.estado), lixo: R.limpar({ obtidos: { x: "a", y: 5 }, pendentes: [1, "z", "z"] }), nulo: R.limpar(null) };
    """)
    assert r["pend"] == ["vulpus:disco_canto_aguas"] and r["de"] == "" and r["b"] == [] and r["col"] == ["falta", "falta", "pendente"] + ["falta"] * 6
    assert r["lixo"] == {"obtidos": {"y": 5}, "pendentes": ["z"], "inseridos": {}} and r["nulo"] == {"obtidos": {}, "pendentes": [], "inseridos": {}}


def test_guardiao_chama_a_entrega_so_dos_andares_com_disco():
    jogo = (BP / "scripts" / "sistemas" / "masm_jogo.js").read_text(encoding="utf-8")
    assert "entregarDiscoDoGuardiao(p, n)" in jogo
    regras = (BP / "scripts" / "sistemas" / "discos_regras.js").read_text(encoding="utf-8")
    assert regras.count("Object.freeze({ andar:") == 6  # andares 1 a 6
