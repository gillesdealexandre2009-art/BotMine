"""Armadura do Dragão e andar 6 (O Fim): os arquivos existem, batem entre si e nada fica de fora (itens, forja, nomes, inimigos, trava do portal)."""
import json
import re
from pathlib import Path

ADDON = Path(__file__).resolve().parent.parent / "addon"
BP, RP = ADDON / "vulpus_bp", ADDON / "vulpus_rp"
SC = BP / "scripts"
PECAS = ("helmet", "chestplate", "leggings", "boots")


def _lang(idioma: str) -> str:
    return (RP / "texts" / f"{idioma}.lang").read_text(encoding="utf-8-sig")


def test_pecas_do_dragao_existem_fora_do_criativo_e_com_nome():
    for peca in PECAS:
        item = json.loads((BP / "items" / f"dragao_{peca}.json").read_text(encoding="utf-8"))["minecraft:item"]
        assert item["description"]["identifier"] == f"vulpus:dragao_{peca}"
        assert item["description"]["menu_category"]["category"] == "equipment", "item sem categoria não é registrado: o servidor dá erro de sintaxe no /give"
        assert (RP / "attachables" / f"dragao_{peca}.json").exists() and (RP / "attachables" / f"dragao_{peca}.player.json").exists()
        assert (RP / "textures" / "vulpus" / "itens" / f"dragao_{peca}.png").exists()
        for idioma in ("pt_BR", "en_US"):
            assert f"item.vulpus:dragao_{peca}.name=" in _lang(idioma)
    assert (RP / "models" / "entity" / "armadura_dragao.geo.json").exists() and (RP / "textures" / "models" / "armor" / "dragao.png").exists()


def test_escama_do_dragao_e_a_forja_do_dragao():
    escama = json.loads((BP / "items" / "escama_dragao.json").read_text(encoding="utf-8"))["minecraft:item"]
    assert escama["description"]["identifier"] == "vulpus:escama_dragao" and escama["components"]["minecraft:max_stack_size"] == 64
    tex = json.loads((RP / "textures" / "item_texture.json").read_text(encoding="utf-8-sig"))["texture_data"]
    assert "vulpus_escama_dragao" in tex and (RP / "textures" / "vulpus" / "itens" / "escama_dragao.png").exists()
    bloco = json.loads((BP / "blocks" / "forja_dragao.json").read_text(encoding="utf-8-sig"))["minecraft:block"]
    assert bloco["description"]["identifier"] == "vulpus:forja_dragao"
    assert "menu_category" not in bloco["description"]
    for chave in ("minecraft:selection_box", "minecraft:collision_box"):
        o, s = bloco["components"][chave]["origin"], bloco["components"][chave]["size"]
        assert -8 <= o[0] and o[0] + s[0] <= 8 and 0 <= o[1] and o[1] + s[1] <= 16 and -8 <= o[2] and o[2] + s[2] <= 8
    assert (RP / "models" / "blocks" / "forja_dragao.geo.json").exists() and (RP / "textures" / "blocks" / "forja_dragao.png").exists()
    assert '"vulpus_forja_dragao"' in (RP / "textures" / "terrain_texture.json").read_text(encoding="utf-8-sig")
    for idioma in ("pt_BR", "en_US"):
        assert "tile.vulpus:forja_dragao.name=" in _lang(idioma) and "item.vulpus:escama_dragao.name=" in _lang(idioma)


def test_forja_do_dragao_nao_toca_nas_regras_da_forja_kitsune():
    """A forja Kitsune continua só visual, de graça e sem volta; a do Dragão é outro sistema, com custo, dono e desfazer."""
    kitsune = (SC / "sistemas" / "forja_kitsune.js").read_text(encoding="utf-8")
    assert "dragao" not in kitsune.lower() and "escama" not in kitsune.lower()
    dragao = (SC / "sistemas" / "forja_dragao.js").read_text(encoding="utf-8")
    corpo = re.search(r"^function trocar\(.*?^}", dragao, re.S | re.M)
    assert corpo and "await" not in corpo.group(0), "a troca é síncrona: nada muda entre conferir e trocar"
    assert corpo.group(0).count("container.setItem(") >= 3  # troca, escamas e a devolução do original
    assert "TAG_MATOU_DRAGAO" in dragao and "copiarConferido" in dragao and "planoDeEscamas" in dragao


def test_andar_seis_esta_ligado_em_todos_os_lugares():
    estado = (SC / "sistemas" / "masm_estado.js").read_text(encoding="utf-8")
    assert "export const ANDARES = 6" in estado
    obra = (SC / "sistemas" / "masm_obra.js").read_text(encoding="utf-8")
    assert len(re.findall(r"\{ N: \d+, salas: \d+ \}", obra)) == 6
    temas = (SC / "sistemas" / "masm_temas.js").read_text(encoding="utf-8")
    assert "TEMA_FIM" in temas and (SC / "sistemas" / "masm_tema_fim.js").exists()
    textos = (SC / "textos" / "masm.js").read_text(encoding="utf-8")
    assert '"O Fim"' in textos and '"Herdeiro do Dragão"' in textos
    loot = (SC / "sistemas" / "masm_loot.js").read_text(encoding="utf-8")
    assert re.search(r"^  6: \{", loot, re.M)
    jogo = (SC / "sistemas" / "masm_jogo.js").read_text(encoding="utf-8")
    assert "a.andar === 5 && !p.hasTag(TAG_MATOU_DRAGAO)" in jogo and "darEscamas" in jogo and "ESCAMAS_MAX_DIA" in jogo
    coracao = (SC / "sistemas" / "masm_tema_coracao.js").read_text(encoding="utf-8")
    assert 'c.portal(zonaFim, "desce")' in coracao, "o andar 5 precisa do arco para O Fim"


def test_inimigos_do_fim_e_golpes_do_chefe():
    dados = (SC / "textos" / "masm_inimigos_dados.js").read_text(encoding="utf-8")
    lista = json.loads(dados[dados.index("Object.freeze(") + len("Object.freeze("): dados.rindex("]") + 1])
    a6 = [e for e in lista if e["andar"] == 6]
    assert sorted(e["papel"] for e in a6) == ["boss", "comum", "comum", "comum", "elite"]
    chefe = next(e for e in a6 if e["papel"] == "boss")
    tipos = {h["t"] for h in chefe["hab"]}
    assert {"tremor", "sismo", "colunas", "erupcao", "feixe", "meteoro"} <= tipos
    assert {h["fase"] for h in chefe["hab"] if "fase" in h} == {1, 2}
    habil = (SC / "sistemas" / "masm_habil.js").read_text(encoding="utf-8")
    existentes = set(re.findall(r'"([a-z]+)"', habil[habil.index("TIPOS"): habil.index("]);", habil.index("TIPOS"))]))
    assert {h["t"] for e in a6 for h in e["hab"]} <= existentes
    for e in a6:
        assert (BP / "entities" / f"m_{e['id']}.json").exists() and (RP / "entity" / f"m_{e['id']}.entity.json").exists()
        for idioma in ("pt_BR", "en_US"):
            assert f"entity.vulpus:m_{e['id']}.name=" in _lang(idioma)
